#include <stdio.h>

int gcd(int x,int y);

int gcd(int x,int y){
	int r;
	if(x<y){
		r=x;
		x=y;
		y=r;
	}
	while(y!=0){
		r=x%y;
		x=y;
		y=r;
	}
	return x;
}

int main(){
	int a[8]={24, 1007, 956, 705, 574, 371, 416, 35}; 
	int b[8]={60, 631,772, 201, 262, 763, 1000, 77};
	int c[8]; 
	int i=0;
	for(i=0;i<8;i++){
		c[i]=gcd(a[i],b[i]);
	}
	for(i=0;i<8;i++){
		printf("%d\t",c[i]);
	}
	return 0;
}
