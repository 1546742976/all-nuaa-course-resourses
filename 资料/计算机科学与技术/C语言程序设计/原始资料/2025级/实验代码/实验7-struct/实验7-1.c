#include <stdio.h>
#include <math.h>
struct Point {
	double x;
	double y;
};

struct Point Input();
void Output(struct Point p);
double Distance(struct Point p1, struct Point p2);

int main(){
	struct Point p1=Input();
	struct Point p2=Input();
	Output(p1);
	Output(p2);
	double d;
	d=Distance(p1,p2);
	printf("The distance is:%f",d);
	return 0;
}

struct Point Input(){
	struct Point p;
	printf("Please input x and y:\n");
	scanf("%lf %lf",&p.x,&p.y);
	return p; 
};

void Output(struct Point p){
	printf("(%f,%f)\n",p.x,p.y);
}

double Distance(struct Point p1, struct Point p2){
	double d;
	d=sqrt((p1.x-p2.x)*(p1.x-p2.x)+(p1.y-p2.y)*(p1.y-p2.y));
	return d;
}
