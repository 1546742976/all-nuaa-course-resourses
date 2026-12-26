#include <stdio.h>

int main(){
	int a[10];
	int *p=a;
	int *end=a+10;
	int t;
	for(p=a;p<end;p++){
		printf("Please input a number:\n");
		scanf("%d",p);
	}
	p=a;
	t=*p;
	for(p=a+1;p<end;p++){
		if(*p<t){
			t=*p;	
		}
	}
	for(p=a;p<end;p++){
		printf("%-4d",*p);
	}
	printf("\n");
	printf("The min number is:%d\n",t);
	return 0;
}
