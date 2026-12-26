#include <stdio.h>

void exchange(int *, int *);

int main(){
	int a,b,c;
	printf("Please input a,b,c in order\n");
	scanf("%d %d %d",&a,&b,&c);
	if(a>b){
		exchange(&a,&b);
	}
	if(a>c){
		exchange(&a,&c);
	}
	if(b>c){
		exchange(&b,&c);
	}
	printf("a=%d,b=%d,c=%d\n",a,b,c);
	return 0;
}

void exchange(int *p1, int *p2){
	int p3;
	p3=*p1;
	*p1=*p2;
	*p2=p3;
}
